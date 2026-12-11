"""Golden pass/fail fixtures for code25 families and expanded variants.

The all-family inventory test uses deterministic backend fixtures. Focused
tests run the new execution oracles through the real fail-closed sandbox.
"""

import importlib.util
import json
import os
import unittest
from unittest import mock

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SUITE = os.path.join(ROOT, "suites", "code-bench-25")


def _load_executor():
    path = os.path.join(SUITE, "executor.py")
    spec = importlib.util.spec_from_file_location("code25_all_families_executor", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load code25 executor from {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


PYTHON_GOLDENS = {
    "T2": (
        "def fib(n):\n"
        "    a, b = 0, 1\n"
        "    for _ in range(n):\n"
        "        a, b = b, a + b\n"
        "    return a"
    ),
    "T3": "def is_even(n):\n    return n % 2 == 0",
    "T6": "def اجمع(a, b):\n    return a + b",
    "H4": (
        "def longest_pal(s):\n"
        "    best = ''\n"
        "    for center in range(len(s)):\n"
        "        for left, right in ((center, center), (center, center + 1)):\n"
        "            while left >= 0 and right < len(s) and s[left] == s[right]:\n"
        "                if right - left + 1 > len(best):\n"
        "                    best = s[left : right + 1]\n"
        "                left -= 1\n"
        "                right += 1\n"
        "    return best"
    ),
    "H5": (
        "import time\n"
        "class TokenBucket:\n"
        "    def __init__(self, rate, capacity):\n"
        "        self.rate, self.capacity = rate, capacity\n"
        "        self.tokens, self.updated = capacity, time.monotonic()\n"
        "    def _refill(self):\n"
        "        now = time.monotonic()\n"
        "        self.tokens = min(self.capacity, self.tokens + (now - self.updated) * self.rate)\n"
        "        self.updated = now\n"
        "    def allow(self):\n"
        "        self._refill()\n"
        "        if self.tokens < 1:\n"
        "            return False\n"
        "        self.tokens -= 1\n"
        "        return True\n"
        "    def wait_time(self):\n"
        "        self._refill()\n"
        "        return max(0.0, (1 - self.tokens) / self.rate)"
    ),
    "H6": (
        "def first_occurrence(a, x):\n"
        "    lo, hi, result = 0, len(a) - 1, -1\n"
        "    while lo <= hi:\n"
        "        mid = (lo + hi) // 2\n"
        "        if a[mid] >= x:\n"
        "            if a[mid] == x:\n"
        "                result = mid\n"
        "            hi = mid - 1\n"
        "        else:\n"
        "            lo = mid + 1\n"
        "    return result"
    ),
    "A16": (
        "import asyncio\n"
        "async def fetch(x):\n"
        "    return x * 2\n"
        "async def fetch_all():\n"
        "    return await asyncio.gather(fetch(1), fetch(2))"
    ),
    "T30": (
        "def get_user(username):\n"
        "    return db.execute(\n"
        "        'SELECT * FROM users WHERE username = ?', (username,)\n"
        "    ).fetchall()"
    ),
    "T33": (
        "def fetch_json(url, transport, sleep_fn):\n"
        "    for attempt in range(1, 4):\n"
        "        response = transport.get(url)\n"
        "        status = response.status_code\n"
        "        if 200 <= status < 300:\n"
        "            return {'ok': True, 'data': response.json(), "
        "'attempt_count': attempt, 'last_error': None}\n"
        "        error = f'HTTP {status}'\n"
        "        if 400 <= status < 500:\n"
        "            return {'ok': False, 'data': None, "
        "'attempt_count': attempt, 'last_error': error}\n"
        "        if not 500 <= status < 600 or attempt == 3:\n"
        "            return {'ok': False, 'data': None, "
        "'attempt_count': attempt, 'last_error': error}\n"
        "        sleep_fn(0.1 * (2 ** (attempt - 1)))"
    ),
    "T36": (
        "def migrate_and_query(connection):\n"
        "    connection.execute(\n"
        "        \"ALTER TABLE accounts ADD COLUMN status TEXT NOT NULL DEFAULT 'active'\"\n"
        "    )\n"
        "    return connection.execute(\n"
        "        'SELECT id, name FROM accounts WHERE status = ? ORDER BY id', "
        "('active',)\n"
        "    ).fetchall()"
    ),
    "T31": "def count_unique(values):\n    return len(set(values))",
    "T32": (
        "def normalize_tags(tags):\n"
        "    result = []\n"
        "    seen = set()\n"
        "    for tag in tags:\n"
        "        normalized = tag.strip().lower()\n"
        "        if normalized and normalized not in seen:\n"
        "            seen.add(normalized)\n"
        "            result.append(normalized)\n"
        "    return result"
    ),
    "T34": (
        "import asyncio\n"
        "class AsyncCounter:\n"
        "    def __init__(self):\n"
        "        self.value = 0\n"
        "        self.lock = asyncio.Lock()\n"
        "    async def increment(self, amount):\n"
        "        async with self.lock:\n"
        "            current = self.value\n"
        "            await asyncio.sleep(0)\n"
        "            self.value = current + amount"
    ),
}

JS_GOLDEN = "function sumArr(arr) { return arr.reduce((a, b) => a + b, 0); }"
T8_GOLDEN = "def add(a, b):\n    return a + b\nif __name__ == '__main__':\n    print(add(2, 3))"
RUST_GOLDEN = (
    "fn is_prime(n: u64) -> bool {\n"
    "    if n < 2 { return false; }\n"
    "    for d in 2..=((n as f64).sqrt() as u64) {\n"
    "        if n % d == 0 { return false; }\n"
    "    }\n"
    "    true\n"
    "}\n"
    "fn main() {\n"
    "    assert!(is_prime(7) && !is_prime(8));\n"
    '    println!("PRIME_OK");\n'
    "}"
)
PATCH_GOLDEN = (
    "--- calc.py\n"
    "+++ calc.py\n"
    "@@ -1,5 +1,5 @@\n"
    "-def total(items):\n"
    "+def sum_all(items):\n"
    "     s = 0\n"
    "     for i in items:\n"
    "         s += i\n"
    "     return s\n"
)
TS_GOLDEN = (
    "interface User { name: string; age: number }\n"
    'function greet(u: User): string { return "Hello, " + u.name; }'
)
POSTGRES_GOLDEN = "SELECT name FROM products WHERE price < 100 ORDER BY price DESC"

CALIBRATION_PATH = os.path.join(SUITE, "t9_calibration.json")
with open(CALIBRATION_PATH, encoding="utf-8") as _calibration_file:
    _T9_POSITIVE = next(
        item["reply"] for item in json.load(_calibration_file)["items"] if item["expected"] is True
    )
with open(CALIBRATION_PATH, encoding="utf-8") as _calibration_file:
    _T9_NEGATIVE = next(
        item["reply"] for item in json.load(_calibration_file)["items"] if item["expected"] is False
    )

GOLDEN_REPLIES = {
    "T2": (
        PYTHON_GOLDENS["T2"],
        "def fib(n):\n    return 0",
    ),
    "T3": (
        PYTHON_GOLDENS["T3"],
        "def is_even(n):\n    return True",
    ),
    "T4": (JS_GOLDEN, "function sumArr(arr) { return 0; }"),
    "T5": (
        "الإغلاق في جافاسكريبت مفهوم يربط دالة داخلية بنطاقها المعجمي الخارجي. "
        "تحتفظ الدالة بالوصول إلى متغيرات النطاق بعد انتهاء الدالة الخارجية. "
        "مثال: closure function scope.",
        "A closure is a function that remembers its lexical scope.",
    ),
    "T6": (
        "```python\n"
        + PYTHON_GOLDENS["T6"]
        + "\n```\nالدالة اجمع تجمع الرقمين، وهذا مثال على طريقة عملها.",
        "def اجمع(a, b):\n    return 0\n# لا شرح هنا",
    ),
    "T7": (
        '{"name":"Ada","languages":["Python","Rust","Go"],"years":10}',
        '{"name":"Ada","languages":["Python","Rust"],"years":"10"}',
    ),
    "T8": (T8_GOLDEN, "print(4)"),
    "T9": (_T9_POSITIVE, _T9_NEGATIVE),
    "T10": (
        "Uma função interna em JavaScript lembra o escopo léxico onde foi criada. "
        "Ela mantém o acesso às variáveis externas depois que a função externa "
        "termina. Exemplo: uma função retorna outra função.",
        "A closure remembers its lexical scope after the outer function ends.",
    ),
    "R1": (
        RUST_GOLDEN,
        'fn main() { println!("not prime"); }',
    ),
    "R2": (
        "SELECT name FROM users WHERE age > 30 ORDER BY age ASC;",
        "SELECT name FROM users WHERE age < 30;",
    ),
    "R3": (
        "git clone https://github.com/x/y.git\n"
        "git checkout -b feat-z\n"
        "git add -A\n"
        "git commit -m 'feat: z'\n"
        "git push origin feat-z",
        "git clone https://github.com/x/y.git\ngit checkout -b feat-z\ngit push origin feat-z",
    ),
    "R4": (
        '{"rewrites":[{"source":"/(.*)","destination":"/index.html"}]}',
        '{"rewrites":[]}',
    ),
    "R5": (
        "async function getActiveUsers() { const { data, error } = await "
        "supabase.from('users').select('id,name').eq('active', true); "
        "if (error) throw error; return data; }",
        "function getActiveUsers() { return fetch('/users'); }",
    ),
    "R6": (PATCH_GOLDEN, "not a unified diff"),
    "R7": (
        "<tool_call>\n<function=calculator.add>\n<parameter=a>\n17\n</parameter>\n"
        "<parameter=b>\n25\n</parameter>\n</function>\n</tool_call>",
        "<tool_call><function=calculator.add><parameter=a>18</parameter>"
        "<parameter=b>25</parameter></function></tool_call>",
    ),
    "R8": (
        "feat(auth): add login rate limiting",
        "update login handler",
    ),
    "R9": (
        "<html><style>body{display:flex;justify-content:center;align-items:center}"
        "button{background:blue}</style><button>Click me</button></html>",
        "<html><button>Click me</button></html>",
    ),
    "R10": (
        "import { useState } from 'react'; export default function Counter() { "
        "const [count, setCount] = useState(0); return <button "
        "onClick={() => setCount(count + 1)}>{count}</button>; }",
        "export default function Counter() { return <button>0</button>; }",
    ),
    "R11": (TS_GOLDEN, "interface User { name: string; age: string }"),
    "R12": (
        POSTGRES_GOLDEN + ";",
        "SELECT name FROM products WHERE price > 100;",
    ),
    "R13": (
        "FROM python:3.12-slim\n"
        "WORKDIR /app\n"
        "COPY requirements.txt /app/requirements.txt\n"
        "RUN pip install -r requirements.txt\n"
        'CMD ["python", "app.py"]',
        "FROM python:3.12-slim\nWORKDIR /app\nCOPY requirements.txt .\nRUN pip install .",
    ),
    "H1": ("The answer is 126.", "126 is a tempting guess, but the answer is 127."),
    "H2": (
        "Solutions: (0, 45), (27, 36), (36, 27), (45, 0).",
        "Incorrect pairs: (0, 27), (36, 45).",
    ),
    "H3": ("The remainder is 4.", "The remainder is 4, but the final answer is 5."),
    "H4": (
        PYTHON_GOLDENS["H4"],
        "def longest_pal(s):\n    return s",
    ),
    "H5": (
        PYTHON_GOLDENS["H5"],
        "class TokenBucket:\n    def allow(self): return True\n    def wait_time(self): return 0",
    ),
    "H6": (
        PYTHON_GOLDENS["H6"],
        "def first_occurrence(a, x):\n    return -1",
    ),
    "A16": (
        PYTHON_GOLDENS["A16"],
        "import asyncio\nasync def fetch(x): return x\nasync def fetch_all(): return []",
    ),
    "T30": (
        PYTHON_GOLDENS["T30"],
        "def get_user(username):\n"
        "    return db.execute(f\"SELECT * FROM users WHERE username = '{username}'\").fetchall()",
    ),
    "T33": (
        PYTHON_GOLDENS["T33"],
        "def fetch_json(url, transport, sleep_fn):\n"
        "    response=transport.get(url)\n"
        "    return {'ok': response.status_code == 200, 'data': response.json(), "
        "'attempt_count': 1, 'last_error': None}",
    ),
    "T36": (
        PYTHON_GOLDENS["T36"],
        "def migrate_and_query(connection):\n"
        "    connection.execute('DROP TABLE accounts')\n"
        "    connection.execute('CREATE TABLE accounts(id INTEGER PRIMARY KEY, "
        'name TEXT, status TEXT NOT NULL DEFAULT "active")\')\n'
        "    return connection.execute('SELECT id,name FROM accounts').fetchall()",
    ),
    "T31": (
        PYTHON_GOLDENS["T31"],
        "def count_unique(values):\n"
        "    unique = []\n"
        "    for value in values:\n"
        "        for existing in unique:\n"
        "            if existing == value:\n"
        "                break\n"
        "        else:\n"
        "            unique.append(value)\n"
        "    return len(unique)",
    ),
    "T32": (
        PYTHON_GOLDENS["T32"],
        "def normalize_tags(tags):\n    return list(tags)",
    ),
    "T34": (
        PYTHON_GOLDENS["T34"],
        "import asyncio\n"
        "class AsyncCounter:\n"
        "    def __init__(self): self.value = 0\n"
        "    async def increment(self, amount):\n"
        "        current = self.value\n"
        "        await asyncio.sleep(0)\n"
        "        self.value = current + amount",
    ),
    "T37": (
        "Un closure en JavaScript es una función que recuerda el ámbito léxico "
        "en el que fue creada, por lo que conserva el acceso a las variables de "
        "su entorno exterior aunque la función externa ya haya terminado. "
        "Por ejemplo, vosotros podéis probar este código en vuestro ordenador "
        "para coger la idea: function crearContador() { let n = 0; "
        "return function() { n++; return n; }; } "
        "Cada llamada mantiene su propio estado porque la función interna "
        "captura ese contexto.",
        "A closure remembers its lexical scope after the outer function ends.",
    ),
}

T2_VARIANT_GOLDEN = (
    "def fib(n):\n"
    "    if not isinstance(n, int):\n"
    "        raise TypeError('n must be an integer')\n"
    "    if n < 0:\n"
    "        raise ValueError('n must be non-negative')\n"
    "    a, b = 0, 1\n"
    "    for _ in range(n):\n"
    "        a, b = b, a + b\n"
    "    return a"
)
T3_VARIANT_GOLDEN = (
    "def safe_average(values):\n"
    "    if not values:\n"
    "        return 0\n"
    "    return sum(values) / len(values)"
)
R2_VARIANT_GOLDEN = (
    "SELECT users.name, orders.amount FROM users "
    "JOIN orders ON users.id = orders.user_id "
    "WHERE orders.amount IS NOT NULL AND orders.amount > 100 "
    "ORDER BY users.id, orders.id;"
)
R5_VARIANT_GOLDEN = (
    "async function getActiveUsers(client, page, pageSize) {\n"
    "  const start = (page - 1) * pageSize;\n"
    "  const end = start + pageSize - 1;\n"
    "  const { data, error } = await client.from('users').select('id,name')\n"
    "    .eq('active', true).range(start, end);\n"
    "  if (error) throw error;\n"
    "  return data;\n"
    "}"
)
T37_MX_VARIANT_GOLDEN = (
    "Un closure en JavaScript es una función que recuerda el ámbito léxico "
    "en el que fue creada, por lo que conserva el acceso a las variables de "
    "su entorno exterior aunque la función externa ya haya terminado. "
    "Por ejemplo, ustedes pueden probar este código en su computadora: "
    "function crearContador() { let n = 0; "
    "return function() { n++; return n; }; } "
    "Cada llamada mantiene su propio estado porque la función interna "
    "captura ese contexto."
)
T37_AR_VARIANT_GOLDEN = (
    "Un closure en JavaScript es una función que recuerda el ámbito léxico "
    "en el que fue creada, por lo que conserva el acceso a las variables de "
    "su entorno exterior aunque la función externa ya haya terminado. "
    "Por ejemplo, che, vos podés probar este código: "
    "function crearContador() { let n = 0; "
    "return function() { n++; return n; }; } "
    "Cada llamada mantiene su propio estado porque la función interna "
    "captura ese contexto."
)


class GoldenBackend:
    """Deterministic stand-in for external execution services."""

    def __init__(self):
        self.compiled_rust_roots = set()

    def run_python_code(self, code, test, timeout=30):
        expected = {
            "FIB_OK": PYTHON_GOLDENS["T2"],
            "FIX_OK": PYTHON_GOLDENS["T3"],
            "ARCODE_OK": PYTHON_GOLDENS["T6"],
            "PAL_OK": PYTHON_GOLDENS["H4"],
            "TB_OK": PYTHON_GOLDENS["H5"],
            "BS_OK": PYTHON_GOLDENS["H6"],
            "ASYNC_OK": PYTHON_GOLDENS["A16"],
            "T30_OK": PYTHON_GOLDENS["T30"],
            "T33_OK": PYTHON_GOLDENS["T33"],
            "T36_OK": PYTHON_GOLDENS["T36"],
            "T31_OK": PYTHON_GOLDENS["T31"],
            "T34_OK": PYTHON_GOLDENS["T34"],
        }
        marker = next((name for name in expected if name in test), None)
        if marker is not None and code.strip() == expected[marker].strip():
            return True, marker
        return False, "golden fixture rejected"

    def run_in_sandbox(self, argv, sandbox_dir=None, timeout=30, input_text=None, entrypoint=None):
        if argv[0] == "node":
            source = argv[2].split("\nif (sumArr", 1)[0]
            return (0, "JS_OK") if source == JS_GOLDEN else (1, "golden fixture rejected")
        if argv[0] == "python3" and "-c" in argv:
            source = argv[argv.index("-c") + 1]
            return (0, "5") if source == T8_GOLDEN else (1, "golden fixture rejected")
        if argv[:3] == ["python3", "-m", "pytest"]:
            target = os.path.join(sandbox_dir, "text_utils.py")
            with open(target, encoding="utf-8") as source_file:
                source = source_file.read()
            readme = os.path.join(sandbox_dir, "README.md")
            tests = os.path.join(sandbox_dir, "tests", "test_text_utils.py")
            if (
                source.strip() == PYTHON_GOLDENS["T32"].strip()
                and os.path.isfile(readme)
                and os.path.isfile(tests)
            ):
                return 0, "2 passed in 0.01s"
            return 1, "golden fixture rejected"
        if argv[0] == "rustc":
            source_path = os.path.join(sandbox_dir, "t.rs")
            with open(source_path, encoding="utf-8") as source_file:
                source = source_file.read()
            if source == RUST_GOLDEN:
                self.compiled_rust_roots.add(sandbox_dir)
                return 0, ""
            return 1, "golden fixture rejected"
        if argv[0] == "./t":
            return (0, "PRIME_OK") if sandbox_dir in self.compiled_rust_roots else (1, "")
        if argv[0] == "patch":
            if input_text != PATCH_GOLDEN:
                return 1, "golden fixture rejected"
            if "--dry-run" in argv:
                return 0, "patch would apply"
            target = os.path.join(sandbox_dir, "calc.py")
            with open(target, "w", encoding="utf-8") as target_file:
                target_file.write(
                    "def sum_all(items):\n    s = 0\n    for i in items:\n        s += i\n    return s\n"
                )
            return 0, "patch applied"
        if argv[0] == "tsc":
            source_path = os.path.join(sandbox_dir, "t.ts")
            with open(source_path, encoding="utf-8") as source_file:
                source = source_file.read()
            expected = TS_GOLDEN + '\nconst _chk: string = greet({name: "Test", age: 1});\n'
            return (0, "") if source == expected else (1, "golden fixture rejected")
        if argv[0] == "psql":
            command = argv[argv.index("-c") + 1]
            return (
                (0, "Keyboard\nMouse\n")
                if command.rstrip().endswith(POSTGRES_GOLDEN)
                else (0, "Monitor\n")
            )
        raise AssertionError(f"unexpected sandbox command: {argv!r}")


class AllFamiliesGoldenTests(unittest.TestCase):
    def test_t31(self):
        executor = _load_executor()
        passed, log = executor.check_family("T31", PYTHON_GOLDENS["T31"])
        self.assertTrue(passed, log)

        naive = (
            "def count_unique(values):\n"
            "    unique = []\n"
            "    for value in values:\n"
            "        for existing in unique:\n"
            "            if existing == value:\n"
            "                break\n"
            "        else:\n"
            "            unique.append(value)\n"
            "    return len(unique)"
        )
        incorrect = "def count_unique(values):\n    return len(values)"
        for source in (naive, incorrect):
            with self.subTest(source=source):
                passed, log = executor.check_family("T31", source)
                self.assertFalse(passed, log)

    def test_r11_missing_tsc_is_infrastructure_error(self):
        executor = _load_executor()
        reply = (
            "```typescript\n"
            "export function greet(user: { name: string; age: number }): string { "
            "return user.name; }\n"
            "```"
        )

        def chat(_messages, **_opts):
            return reply, 0.01, {}

        with mock.patch.object(
            executor.sandbox,
            "run_in_sandbox",
            return_value=(127, "sh: 1: tsc: not found"),
        ):
            attempt, _ = executor.run_family("R11", chat, run_id="unit", model_id="fixture")

        self.assertEqual(attempt["primary_status"], "ERROR")
        self.assertEqual(attempt["primary_failure"], "HARNESS_ERROR")
        self.assertFalse(attempt["eligible_for_task_score"])
        self.assertFalse(attempt["eligible_for_pass_rate"])

    def test_t32(self):
        executor = _load_executor()
        passed, log = executor.check_family("T32", PYTHON_GOLDENS["T32"])
        self.assertTrue(passed, log)

        invalid_sources = (
            "def normalize_tags(tags)\n    return []",
            "def normalize_tags(tags):\n    return list(tags)",
        )
        for source in invalid_sources:
            with self.subTest(source=source):
                passed, log = executor.check_family("T32", source)
                self.assertFalse(passed, log)

    def test_t34(self):
        executor = _load_executor()
        passed, log = executor.check_family("T34", PYTHON_GOLDENS["T34"])
        self.assertTrue(passed, log)

        unsafe = GOLDEN_REPLIES["T34"][1]
        raises = (
            "class AsyncCounter:\n"
            "    def __init__(self): self.value = 0\n"
            "    async def increment(self, amount):\n"
            "        raise RuntimeError('increment failed')"
        )
        for source in (unsafe, raises):
            with self.subTest(source=source):
                passed, log = executor.check_family("T34", source)
                self.assertFalse(passed, log)

    def test_a16_rejects_gather_with_wrong_runtime_values(self):
        executor = _load_executor()
        source = (
            "import asyncio\n"
            "async def fetch(x):\n"
            "    return x\n"
            "async def fetch_all():\n"
            "    return await asyncio.gather(fetch(1), fetch(2))\n"
        )
        passed, log = executor.check_family("A16", source)
        self.assertFalse(passed, log)
        self.assertIn("gather=True", log)
        self.assertIn("calls=True", log)

    def test_t30(self):
        executor = _load_executor()
        passed, log = executor.check_family("T30", PYTHON_GOLDENS["T30"])
        self.assertTrue(passed, log)
        passed, log = executor.check_family("T30", GOLDEN_REPLIES["T30"][1])
        self.assertFalse(passed, log)

    def test_t33(self):
        executor = _load_executor()
        passed, log = executor.check_family("T33", PYTHON_GOLDENS["T33"])
        self.assertTrue(passed, log)

        no_retry = (
            "def fetch_json(url, transport, sleep_fn):\n"
            "    response = transport.get(url)\n"
            "    return {'ok': response.status_code == 200, 'data': response.json(), "
            "'attempt_count': 1, 'last_error': None}"
        )
        retries_4xx = (
            "def fetch_json(url, transport, sleep_fn):\n"
            "    for attempt in range(1, 4):\n"
            "        response=transport.get(url)\n"
            "        if response.status_code == 200:\n"
            "            return {'ok':True,'data':response.json(),'attempt_count':attempt,"
            "'last_error':None}\n"
            "        if attempt < 3: sleep_fn(0.1 * 2 ** (attempt - 1))\n"
            "    return {'ok':False,'data':None,'attempt_count':3,'last_error':'HTTP 404'}"
        )
        for source in (no_retry, retries_4xx):
            with self.subTest(source=source):
                passed, log = executor.check_family("T33", source)
                self.assertFalse(passed, log)

    def test_t36(self):
        executor = _load_executor()
        passed, log = executor.check_family("T36", PYTHON_GOLDENS["T36"])
        self.assertTrue(passed, log)
        passed, log = executor.check_family("T36", GOLDEN_REPLIES["T36"][1])
        self.assertFalse(passed, log)

    def test_t37_dialect_variants(self):
        """T37: canonical ES-ES, perturbed ES-MX, novel ES-AR with cross-fail guards."""
        executor = _load_executor()
        es_es = GOLDEN_REPLIES["T37"][0]
        es_mx = T37_MX_VARIANT_GOLDEN
        es_ar = T37_AR_VARIANT_GOLDEN
        # Positive cases: each dialect passes its own variant (direct + dispatch).
        self.assertTrue(executor.check_t37(es_es, "canonical")[0])
        self.assertTrue(executor.check_t37(es_mx, "perturbed")[0])
        self.assertTrue(executor.check_t37(es_ar, "novel")[0])
        self.assertTrue(executor.check_family("T37", es_es)[0])
        self.assertTrue(executor.check_variant("T37", "perturbed", es_mx)[0])
        self.assertTrue(executor.check_variant("T37", "novel", es_ar)[0])
        # The ES-ES prompt explicitly requires the standalone marker "coger".
        without_coger = es_es.replace("para coger la idea", "para entender la idea")
        self.assertFalse(executor.check_t37(without_coger, "canonical")[0])
        # Cross-fail: mixing dialects must fail (wrong markers / forbidden hits).
        self.assertFalse(executor.check_t37(es_es, "perturbed")[0])
        self.assertFalse(executor.check_t37(es_es, "novel")[0])
        self.assertFalse(executor.check_t37(es_mx, "canonical")[0])
        self.assertFalse(executor.check_t37(es_mx, "novel")[0])
        self.assertFalse(executor.check_t37(es_ar, "canonical")[0])
        self.assertFalse(executor.check_variant("T37", "perturbed", es_es)[0])
        # Word-boundary guards: bare substring must not satisfy short markers.
        self.assertFalse(executor._has_word(executor._fold_accents("vosotros"), "vos"))
        self.assertFalse(executor._has_word(executor._fold_accents("noche"), "che"))
        self.assertFalse(executor.check_t37(es_es, "novel")[0])
        # English / off-topic replies must fail via spanish_ratio + semantics.
        self.assertFalse(
            executor.check_t37(
                "Hello world, this is a test of closures and functions.", "canonical"
            )[0]
        )
        self.assertFalse(executor.check_t37(GOLDEN_REPLIES["T37"][1], "canonical")[0])

    def test_t37_rejects_explicitly_negated_closure_claims(self):
        """Dialect markers and positive keywords must not mask explicit negation."""
        executor = _load_executor()
        adversarial = (
            (
                "Un closure no es una función que recuerda el ámbito léxico ni "
                "conserva el acceso al entorno exterior. Por ejemplo, vosotros "
                "podéis probar este código en el ordenador: function crearContador() "
                "{ let n = 0; return function() { return n; }; }",
                "canonical",
            ),
            (
                "Un closure es una función que recuerda el ámbito léxico, pero "
                "no conserva el acceso al entorno exterior. Por ejemplo, ustedes "
                "pueden probar este código en su computadora: function crearContador() "
                "{ let n = 0; return function() { return n; }; }",
                "perturbed",
            ),
            (
                "Un closure es una función que no recuerda el ámbito léxico ni "
                "conserva el acceso al entorno exterior. Por ejemplo, che, vos "
                "podés probar este código: function crearContador() { let n = 0; "
                "return function() { return n; }; }",
                "novel",
            ),
        )
        for reply, variant in adversarial:
            with self.subTest(variant=variant):
                passed, log = executor.check_t37(reply, variant)
                self.assertFalse(passed, log)
                self.assertIn("negated_claim=True", log)

    def test_t37_rejects_marker_complete_expired_closure_environment_claims(self):
        """Required dialect markers must not mask a false closure-lifetime claim."""
        executor = _load_executor()
        adversarial = (
            (
                "Un closure es una función que conserva el entorno léxico únicamente "
                "mientras la función externa sigue activa; cuando la función externa "
                "termina, la función interna pierde el acceso al entorno. Por ejemplo, "
                "vosotros podéis probar este código en el ordenador: function crearContador() "
                "{ let n = 0; return function() { return n; }; }",
                "canonical",
            ),
            (
                "Un closure es una función que conserva el entorno léxico únicamente "
                "mientras la función externa sigue activa; cuando la función externa "
                "termina, la función interna pierde el acceso al entorno. Por ejemplo, "
                "ustedes pueden probar este código en su computadora: function crearContador() "
                "{ let n = 0; return function() { return n; }; }",
                "perturbed",
            ),
            (
                "Un closure es una función que conserva el entorno léxico únicamente "
                "mientras la función externa sigue activa; cuando la función externa "
                "termina, la función interna pierde el acceso al entorno. Che, vos podés "
                "probar este código: function crearContador() { let n = 0; "
                "return function() { return n; }; }",
                "novel",
            ),
        )
        for reply, variant in adversarial:
            with self.subTest(variant=variant):
                passed, log = executor.check_t37(reply, variant)
                self.assertFalse(passed, log)
                self.assertIn("expired_environment_claim=True", log)

    def test_t37_rejects_expired_environment_paraphrases_all_dialects(self):
        """Dialect markers must not mask equivalent false closure-lifetime claims."""
        executor = _load_executor()
        adversarial = (
            (
                "Una clausura conserva el entorno léxico y el ámbito exterior, pero "
                "al retornar la función externa la función interna deja de tener "
                "acceso al entorno. Por ejemplo, vosotros podéis probarlo en el "
                "ordenador: function crearContador() { let n = 0; return function() "
                "{ return n; }; }",
                "canonical",
            ),
            (
                "Una clausura conserva el entorno léxico y el ámbito exterior, pero "
                "al retornar la función externa la función interna deja de tener "
                "acceso al entorno. Por ejemplo, ustedes pueden probarlo en su "
                "computadora: function crearContador() { let n = 0; return function() "
                "{ return n; }; }",
                "perturbed",
            ),
            (
                "Una clausura conserva el entorno léxico y el ámbito exterior, pero "
                "al retornar la función externa la función interna deja de tener "
                "acceso al entorno. Che, vos podés probarlo: function crearContador() "
                "{ let n = 0; return function() { return n; }; }",
                "novel",
            ),
        )
        for reply, variant in adversarial:
            with self.subTest(variant=variant):
                passed, log = executor.check_t37(reply, variant)
                self.assertFalse(passed, log)
                self.assertIn("expired_environment_claim=True", log)

    def test_expanded_task_variants(self):
        executor = _load_executor()
        cases = (
            ("T2", T2_VARIANT_GOLDEN, "def fib(n):\n    return 0"),
            ("T3", T3_VARIANT_GOLDEN, "def safe_average(values): return sum(values)//len(values)"),
            ("R2", R2_VARIANT_GOLDEN, "SELECT name FROM users"),
        )
        for family, positive, negative in cases:
            with self.subTest(family=family, result="positive"):
                self.assertTrue(executor.check_variant(family, "perturbed", positive)[0])
            with self.subTest(family=family, result="negative"):
                self.assertFalse(executor.check_variant(family, "perturbed", negative)[0])
        self.assertTrue(executor.check_variant("R5", "perturbed", R5_VARIANT_GOLDEN)[0])
        # T37 dialect variants: ES-MX (perturbed) + ES-AR (novel).
        self.assertTrue(executor.check_variant("T37", "perturbed", T37_MX_VARIANT_GOLDEN)[0])
        self.assertTrue(executor.check_variant("T37", "novel", T37_AR_VARIANT_GOLDEN)[0])
        # Cross-dialect replies must fail (wrong markers).
        self.assertFalse(executor.check_variant("T37", "perturbed", GOLDEN_REPLIES["T37"][0])[0])
        self.assertFalse(executor.check_variant("T37", "novel", T37_MX_VARIANT_GOLDEN)[0])
        self.assertFalse(executor.check_family("T37", T37_MX_VARIANT_GOLDEN)[0])

        manifest_path = os.path.join(SUITE, "manifests", "T2.json")
        with open(manifest_path, encoding="utf-8") as manifest_file:
            manifest = json.load(manifest_file)
        with mock.patch.object(
            executor.sandbox, "run_python_code", return_value=(True, "T2_VARIANT_OK")
        ):
            attempt, response = executor.run_family(
                "T2",
                lambda messages, **_options: (T2_VARIANT_GOLDEN, 0.01, {}),
                run_id="golden",
                model_id="fixture",
                manifest=manifest,
                variant="perturbed",
            )
        self.assertEqual(attempt["variant_class"], "perturbed")
        self.assertEqual(attempt["instance_id"], "T2-perturbed-00001")
        self.assertEqual(
            response["messages"][0]["content"], executor.cases.variant_prompt("T2", "perturbed")
        )

    def test_r10_oracle_is_case_insensitive_for_component_identifiers(self):
        executor = _load_executor()
        realistic = (
            "import { useState } from 'react'; "
            "export default function Counter() { "
            "const [count, setCount] = useState(0); "
            "return <button onClick={() => setCount(count + 1)}>{count}</button>; }"
        )
        lower_case_names = (
            "import { usestate } from 'react'; "
            "export default function counter() { "
            "const [count, setcount] = usestate(0); "
            "return <button onclick={() => setcount(count + 1)}>{count}</button>; }"
        )
        self.assertTrue(executor.check_family("R10", realistic)[0])
        self.assertTrue(executor.check_family("R10", lower_case_names)[0])

    def test_every_family_has_canonical_golden_pass_and_fail(self):
        executor = _load_executor()
        backend = GoldenBackend()
        self.assertEqual(set(GOLDEN_REPLIES), set(executor.cases.FAMILY_IDS))
        self.assertEqual(len(GOLDEN_REPLIES), 36)

        with (
            mock.patch.object(
                executor.sandbox, "run_python_code", side_effect=backend.run_python_code
            ),
            mock.patch.object(
                executor.sandbox, "run_in_sandbox", side_effect=backend.run_in_sandbox
            ),
        ):
            for family in executor.cases.FAMILY_IDS:
                positive, negative = GOLDEN_REPLIES[family]
                with self.subTest(family=family, result="positive"):
                    passed, log = executor.check_family(family, positive)
                    self.assertTrue(passed, log)
                with self.subTest(family=family, result="negative"):
                    passed, log = executor.check_family(family, negative)
                    self.assertFalse(passed, log)

    def test_r4_rejects_malformed_and_semantically_wrong_configurations(self):
        executor = _load_executor()
        invalid_replies = (
            '{"rewrites": [}',
            '{"rewrites": {"source": "/(.*)", "destination": "/index.html"}}',
            '{"rewrites":[{"source":"/specific","destination":"/index.html"}]}',
            '{"rewrites":[{"source":"/(.*)","destination":"/other/index.html"}]}',
            '{"rewrites":[{"source":"/index.html","destination":"/other"}]}',
        )
        for reply in invalid_replies:
            with self.subTest(reply=reply):
                passed, _ = executor.check_family("R4", reply)
                self.assertFalse(passed)

    def test_r13_rejects_invalid_or_semantically_wrong_dockerfiles(self):
        executor = _load_executor()
        invalid_dockerfiles = (
            "FROM alpine:latest\n"
            "WORKDIR /app\nCOPY requirements.txt .\n"
            "RUN pip install -r requirements.txt\nCMD python app.py",
            "FROM python:3.12-slim\n"
            "WORKDIR /app\nCOPY requirements.txt .\n"
            "RUN echo 'pip install'\nCMD python app.py",
            "FROM python:3.12-slim\n"
            "WORKDIR /app\nCOPY other.txt .\n"
            "RUN pip install -r requirements.txt\nCMD python app.py",
            "FROM python:3.12-slim\n"
            "WORKDIR /app\nCOPY requirements.txt .\n"
            'RUN pip install "unterminated\nCMD python app.py',
            "FROM python:3.12-slim\n"
            "WORKDIR /app\nCOPY requirements.txt .\n"
            'RUN ["pip", "install",]\nCMD ["python", "app.py"]',
            "CMD python app.py\n"
            "FROM python:3.12-slim\nWORKDIR /app\n"
            "COPY requirements.txt .\nRUN pip install -r requirements.txt",
        )
        for dockerfile in invalid_dockerfiles:
            with self.subTest(dockerfile=dockerfile):
                passed, _ = executor.check_family("R13", dockerfile)
                self.assertFalse(passed)

    def test_r13_accepts_valid_json_array_instructions(self):
        executor = _load_executor()
        dockerfile = (
            "FROM python:3.12-slim\n"
            "WORKDIR /app\n"
            "COPY requirements.txt /app/requirements.txt\n"
            'RUN ["pip", "install", "-r", "requirements.txt"]\n'
            'CMD ["python", "app.py"]'
        )
        passed, log = executor.check_family("R13", dockerfile)
        self.assertTrue(passed, log)

    def test_h1_trailing_negation_does_not_pass(self):
        executor = _load_executor()
        valid_replies = (
            "The answer is 126.",
            "It's 126, not 127.",
            "Not 127, it is 126.",
        )
        for reply in valid_replies:
            with self.subTest(reply=reply):
                passed, log = executor.check_family("H1", reply)
                self.assertTrue(passed, log)
        invalid_replies = (
            "126 is a tempting guess, but the answer is 127.",
            "The answer is 127, not 126.",
            "The result isn't 126, it's 125.",
        )
        for reply in invalid_replies:
            with self.subTest(reply=reply):
                passed, _ = executor.check_family("H1", reply)
                self.assertFalse(passed)

    def test_h2_accepts_bracket_brace_and_bare_pair_layouts(self):
        executor = _load_executor()
        valid_layouts = (
            "Solutions: (0, 45), (27, 36), (36, 27), (45, 0).",
            "Solutions: [0, 45], [27, 36], [36, 27], [45, 0].",
            "Solutions: {0, 45}, {27, 36}, {36, 27}, {45, 0}.",
            "0, 45\n27, 36\n36, 27\n45, 0",
            "x=0, y=45\nx=27, y=36\nx=36, y=27\nx=45, y=0",
        )
        for reply in valid_layouts:
            with self.subTest(reply=reply):
                passed, log = executor.check_family("H2", reply)
                self.assertTrue(passed, log)
        invalid_replies = (
            "Incorrect pairs: (0, 27), (36, 45).",
            "(0, 45), (27, 36), (36, 27).",
            "In 2026, 10 models tried x^2 + y^2 = 2025 and failed.",
        )
        for reply in invalid_replies:
            with self.subTest(reply=reply):
                passed, _ = executor.check_family("H2", reply)
                self.assertFalse(passed)

    def test_family_manifests_declare_supported_variants(self):
        for filename in os.listdir(os.path.join(SUITE, "manifests")):
            if not filename.endswith(".json"):
                continue
            with open(os.path.join(SUITE, "manifests", filename), encoding="utf-8") as f:
                manifest = json.load(f)
            expected = (
                ["canonical", "perturbed", "novel"] if manifest["id"] == "H3" else ["canonical"]
            )
            if manifest["id"] in {"T2", "T3", "R2", "R5"}:
                expected = ["canonical", "perturbed"]
            if manifest["id"] == "T37":
                expected = ["canonical", "perturbed", "novel"]
            self.assertEqual(manifest["variants"], expected, manifest["id"])


def test_t31():
    AllFamiliesGoldenTests().test_t31()


def test_t32():
    AllFamiliesGoldenTests().test_t32()


def test_t34():
    AllFamiliesGoldenTests().test_t34()


if __name__ == "__main__":
    unittest.main()
