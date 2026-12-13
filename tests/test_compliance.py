"""Автоматический аудит репозитория по правилам оформления."""

import ast
import re
import subprocess
import tokenize
import unittest
from pathlib import Path

import setup_path

ROOT_DIR = setup_path.ROOT_DIR
SOURCE_DIR = ROOT_DIR / "src"
TESTS_DIR = ROOT_DIR / "tests"

PYTHON_SUFFIX = ".py"
CFG_SUFFIX = ".cfg"
PS_SUFFIX = ".ps1"
SHELL_FILES = ("run.sh", "run.bat")

MAX_LINE_PYTHON = 79
MAX_LINE_OTHER = 120
MAX_FILE_LINES = 1000
MAX_FUNCTION_LINES = 40
MAX_ARGUMENTS = 7
MAX_COMPLEXITY = 10
BASE_COMPLEXITY = 1
ZERO = 0
ONE = 1

REQUIRED_FILES = ("README.md", ".gitignore", "run.sh", "run.bat")
REQUIRED_DIRS = ("src", "tests")

COMMIT_RE = re.compile(r"^feat(\([^)]+\))?!?: \S.*$")
CLASS_NAME_RE = re.compile(r"^[A-Z][A-Za-z0-9]*$")
FUNCTION_NAME_RE = re.compile(r"^[a-z_][a-z0-9_]*$")
MODULE_NAME_RE = re.compile(r"^[a-z_][a-z0-9_]*\.py$")
CONSTANT_NAME_RE = re.compile(r"^[A-Z_][A-Z0-9_]*$")

FORBIDDEN_METHODS = ("setUp", "tearDown")

ARCHIVE_SUFFIXES = (".zip", ".tar", ".gz", ".tgz", ".7z", ".rar", ".bz2")
BINARY_SUFFIXES = (
    ".exe",
    ".dll",
    ".so",
    ".dylib",
    ".bin",
    ".pyc",
    ".pyo",
    ".class",
    ".jar",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".pdf",
    ".whl",
    ".ico",
    ".bmp",
)
SERVICE_PARTS = frozenset({"__pycache__", ".pytest_cache", ".mypy_cache"})
SERVICE_SUFFIXES = (".pyc", ".pyo")
BUILD_PARTS = frozenset({"build", "dist", "output"})
EDITOR_PARTS = frozenset({".vscode", ".idea"})

FUNCTION_TYPES = (ast.FunctionDef, ast.AsyncFunctionDef)
DEFINITION_TYPES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
BRANCH_TYPES = (
    ast.If,
    ast.For,
    ast.AsyncFor,
    ast.While,
    ast.ExceptHandler,
    ast.IfExp,
    ast.comprehension,
)


def relative_path(path):
    """Вернуть путь относительно корня репозитория."""
    return path.relative_to(ROOT_DIR).as_posix()


def python_files():
    """Вернуть все Python-файлы проекта."""
    files = sorted(SOURCE_DIR.glob("*.py"))
    files.extend(sorted(TESTS_DIR.glob("*.py")))
    return files


def text_files():
    """Вернуть файлы, для которых действуют лимиты длины строк."""
    files = python_files()
    files.extend(sorted(TESTS_DIR.glob("*" + CFG_SUFFIX)))
    files.extend(sorted(TESTS_DIR.glob("*" + PS_SUFFIX)))
    for name in SHELL_FILES:
        files.append(ROOT_DIR / name)
    return [path for path in files if path.is_file()]


def read_lines(path):
    """Прочитать файл и вернуть список строк."""
    return path.read_text(encoding="utf-8", errors="replace").splitlines()


def parse_module(path):
    """Разобрать Python-файл в дерево AST."""
    text = path.read_text(encoding="utf-8")
    return ast.parse(text, filename=str(path))


def definition_nodes(module):
    """Вернуть все определения классов и функций модуля."""
    return [
        node
        for node in ast.walk(module)
        if isinstance(node, DEFINITION_TYPES)
    ]


def function_nodes(module):
    """Вернуть все определения функций и методов модуля."""
    return [
        node
        for node in ast.walk(module)
        if isinstance(node, FUNCTION_TYPES)
    ]


def structure_violations():
    """Проверить наличие обязательных файлов и каталогов."""
    violations = []
    for name in REQUIRED_FILES:
        if not (ROOT_DIR / name).is_file():
            violations.append(f"С1-С5: нет обязательного файла {name}")
    for name in REQUIRED_DIRS:
        if not (ROOT_DIR / name).is_dir():
            violations.append(f"С3-С4: нет обязательного каталога {name}")
    return violations


def git_output(arguments):
    """Выполнить git-команду и вернуть её вывод."""
    result = subprocess.run(
        ["git", *arguments],
        cwd=str(ROOT_DIR),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if result.returncode != ZERO:
        return ""
    return result.stdout


def git_available():
    """Проверить, что git доступен в системе."""
    result = subprocess.run(
        ["git", "--version"],
        capture_output=True,
        check=False,
    )
    return result.returncode == ZERO


def split_lines(text):
    """Разбить вывод команды на непустые строки."""
    return [line.strip() for line in text.splitlines() if line.strip()]


def tracked_files():
    """Вернуть файлы, отслеживаемые git."""
    return split_lines(git_output(["ls-files"]))


def commit_subjects():
    """Вернуть заголовки всех коммитов репозитория."""
    return split_lines(git_output(["log", "--all", "--format=%s"]))


def commit_violations():
    """Проверить формат сообщений коммитов."""
    violations = []
    for subject in commit_subjects():
        if not COMMIT_RE.match(subject):
            violations.append(f"С6: не Conventional Commit: {subject}")
    return violations


def artifact_messages(path):
    """Вернуть нарушения Г1-Г5 для одного файла из индекса."""
    messages = []
    lower = path.lower()
    parts = set(Path(path).parts)
    if lower.endswith(ARCHIVE_SUFFIXES):
        messages.append(f"Г1: архив в индексе: {path}")
    if lower.endswith(BINARY_SUFFIXES):
        messages.append(f"Г2: бинарный файл в индексе: {path}")
    if parts & SERVICE_PARTS or lower.endswith(SERVICE_SUFFIXES):
        messages.append(f"Г3: служебный файл Python: {path}")
    if parts & BUILD_PARTS:
        messages.append(f"Г4: артефакт сборки: {path}")
    if parts & EDITOR_PARTS:
        messages.append(f"Г5: настройки редактора: {path}")
    return messages


def generated_violations():
    """Проверить отсутствие артефактов среди файлов git."""
    violations = []
    for path in tracked_files():
        violations.extend(artifact_messages(path))
    return violations


def line_length_violations():
    """Проверить длину строк в исходных файлах."""
    violations = []
    for path in text_files():
        name = relative_path(path)
        if path.suffix == PYTHON_SUFFIX:
            limit = MAX_LINE_PYTHON
        else:
            limit = MAX_LINE_OTHER
        for number, line in enumerate(read_lines(path), start=ONE):
            if len(line) > limit:
                violations.append(
                    f"Р2/Р6: {name}:{number}: длина {len(line)}"
                )
    return violations


def file_length_violations():
    """Проверить, что файлы не длиннее 1000 строк."""
    violations = []
    for path in text_files():
        count = len(read_lines(path))
        if count > MAX_FILE_LINES:
            violations.append(f"Р1: {relative_path(path)}: {count} строк")
    return violations


def function_length_violations():
    """Проверить, что функции не длиннее 40 строк."""
    violations = []
    for path in python_files():
        name = relative_path(path)
        for node in function_nodes(parse_module(path)):
            length = node.end_lineno - node.lineno + ONE
            if length > MAX_FUNCTION_LINES:
                violations.append(
                    f"Ф1: {name}:{node.lineno}: длина {length}"
                )
    return violations


def argument_violations():
    """Проверить, что у функций не больше семи аргументов."""
    violations = []
    for path in python_files():
        name = relative_path(path)
        for node in function_nodes(parse_module(path)):
            count = len(node.args.args) + len(node.args.kwonlyargs)
            if count > MAX_ARGUMENTS:
                violations.append(f"А1: {name}:{node.lineno}: {count} args")
    return violations


def complexity_of(node):
    """Вернуть цикломатическую сложность функции."""
    total = BASE_COMPLEXITY
    for child in ast.walk(node):
        if isinstance(child, ast.BoolOp):
            total += len(child.values) - ONE
        elif isinstance(child, BRANCH_TYPES):
            total += ONE
    return total


def complexity_violations():
    """Проверить цикломатическую сложность функций."""
    violations = []
    for path in python_files():
        name = relative_path(path)
        for node in function_nodes(parse_module(path)):
            total = complexity_of(node)
            if total > MAX_COMPLEXITY:
                violations.append(
                    f"Ц1: {name}:{node.lineno}: сложность {total}"
                )
    return violations


def definition_messages(name, module):
    """Вернуть нарушения К1 для классов и функций модуля."""
    messages = []
    for node in definition_nodes(module):
        if ast.get_docstring(node) is None:
            messages.append(f"К1: {name}:{node.lineno}: нет docstring")
    return messages


def docstring_violations():
    """Проверить наличие docstring у модулей, классов и функций."""
    violations = []
    for path in python_files():
        module = parse_module(path)
        name = relative_path(path)
        if ast.get_docstring(module) is None:
            violations.append(f"К1: {name}: нет docstring модуля")
        violations.extend(definition_messages(name, module))
    return violations


def comment_violations():
    """Найти комментарии вместо docstring в Python-файлах."""
    violations = []
    for path in python_files():
        name = relative_path(path)
        with path.open(encoding="utf-8") as stream:
            for item in tokenize.generate_tokens(stream.readline):
                if item.type == tokenize.COMMENT:
                    violations.append(f"К1: {name}:{item.start[0]}")
    return violations


def is_numeric_literal(node):
    """Проверить, что узел является числовым литералом."""
    if not isinstance(node, ast.Constant):
        return False
    if isinstance(node.value, bool):
        return False
    return isinstance(node.value, (int, float))


def comparison_messages(name, node):
    """Вернуть нарушения М1 для одного узла сравнения."""
    messages = []
    operands = [node.left]
    operands.extend(node.comparators)
    for operand in operands:
        if is_numeric_literal(operand):
            messages.append(
                f"М1: {name}:{operand.lineno}: число в сравнении"
            )
    return messages


def magic_number_violations():
    """Найти числовые литералы внутри сравнений."""
    violations = []
    for path in python_files():
        name = relative_path(path)
        for node in ast.walk(parse_module(path)):
            if isinstance(node, ast.Compare):
                violations.extend(comparison_messages(name, node))
    return violations


def definition_name_messages(name, module):
    """Вернуть нарушения имён классов и функций модуля."""
    messages = []
    for node in definition_nodes(module):
        if isinstance(node, ast.ClassDef):
            if not CLASS_NAME_RE.match(node.name):
                messages.append(f"И1: {name}:{node.lineno}: {node.name}")
        elif not FUNCTION_NAME_RE.match(node.name):
            messages.append(f"И1: {name}:{node.lineno}: {node.name}")
        elif node.name in FORBIDDEN_METHODS:
            messages.append(f"И1: {name}:{node.lineno}: {node.name}")
    return messages


def constant_messages(name, module):
    """Вернуть нарушения имён констант модуля."""
    messages = []
    for node in module.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    if not CONSTANT_NAME_RE.match(target.id):
                        messages.append(
                            f"И1: {name}:{node.lineno}: {target.id}"
                        )
    return messages


def naming_violations():
    """Проверить имена файлов, классов, функций и констант."""
    violations = []
    for path in python_files():
        name = relative_path(path)
        if not MODULE_NAME_RE.match(path.name):
            violations.append(f"И1: недопустимое имя файла {name}")
        module = parse_module(path)
        violations.extend(definition_name_messages(name, module))
        violations.extend(constant_messages(name, module))
    return violations


def assert_no_violations(testcase, violations):
    """Провалить тест, если список нарушений не пуст."""
    testcase.assertFalse(violations, msg="\n".join(violations))


class ComplianceTest(unittest.TestCase):
    """Проверки соответствия правилам оформления репозитория."""

    def test_structure(self):
        """С1-С5: обязательные файлы и каталоги присутствуют."""
        assert_no_violations(self, structure_violations())

    def test_commit_format(self):
        """С6: все сообщения коммитов оформлены как feat:."""
        if not git_available():
            self.skipTest("git недоступен")
        assert_no_violations(self, commit_violations())

    def test_generated_files(self):
        """Г1-Г5: в индексе нет архивов, бинарников и артефактов."""
        if not git_available():
            self.skipTest("git недоступен")
        assert_no_violations(self, generated_violations())

    def test_line_lengths(self):
        """Р2, Р6: строки не длиннее допустимых значений."""
        assert_no_violations(self, line_length_violations())

    def test_file_lengths(self):
        """Р1: файлы не длиннее 1000 строк."""
        assert_no_violations(self, file_length_violations())

    def test_function_lengths(self):
        """Ф1: функции не длиннее 40 строк."""
        assert_no_violations(self, function_length_violations())

    def test_argument_counts(self):
        """А1: функций с более чем семью аргументами нет."""
        assert_no_violations(self, argument_violations())

    def test_docstrings(self):
        """К1: у модулей, классов и функций есть docstring."""
        assert_no_violations(self, docstring_violations())

    def test_comments(self):
        """К1: в Python-коде нет комментариев вместо docstring."""
        assert_no_violations(self, comment_violations())

    def test_complexity(self):
        """Ц1: цикломатическая сложность функций не выше десяти."""
        assert_no_violations(self, complexity_violations())

    def test_magic_numbers(self):
        """М1: в сравнениях нет числовых литералов."""
        assert_no_violations(self, magic_number_violations())

    def test_identifiers(self):
        """И1: имена соответствуют PEP 8."""
        assert_no_violations(self, naming_violations())


if __name__ == "__main__":
    unittest.main()
