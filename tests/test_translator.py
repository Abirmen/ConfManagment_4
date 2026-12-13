"""Модульные тесты транслятора варианта 2."""

import subprocess
import sys
import unittest
from pathlib import Path
from xml.etree import ElementTree

import setup_path
from constants import EXIT_FAILURE, EXIT_SUCCESS, XML_ROOT_TAG
from errors import ConfigSyntaxError
from lexer import Lexer
from parser import Parser
from xml_serializer import build_xml

ROOT_DIR = setup_path.ROOT_DIR
TESTS_DIR = Path(__file__).resolve().parent

EXAMPLE_FILES = (
    "game_config.cfg",
    "sensor_network.cfg",
    "web_service.cfg",
)

ERROR_FILES = (
    "err_array_syntax.cfg",
    "err_bad_name.cfg",
    "err_bad_number.cfg",
    "err_dict_syntax.cfg",
    "err_no_semicolon.cfg",
    "err_postfix_stack.cfg",
    "err_unclosed_comment.cfg",
    "err_undef_const.cfg",
)


def translate_text(text):
    """Перевести текст конфигурации в список значений."""
    return Parser(Lexer(text).tokenize()).parse()


def translate_to_xml(text):
    """Перевести текст конфигурации в XML-строку."""
    return build_xml(translate_text(text))


def read_config(name):
    """Прочитать текст тестовой конфигурации по имени файла."""
    return (TESTS_DIR / name).read_text(encoding="utf-8")


def run_cli(source):
    """Запустить CLI транслятора и передать текст через stdin."""
    return subprocess.run(
        [sys.executable, "src/main.py"],
        input=source,
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=str(ROOT_DIR),
        check=False,
    )


class LexerTest(unittest.TestCase):
    """Проверки лексического анализатора."""

    def test_line_comment_is_skipped(self):
        """Однострочный комментарий не влияет на результат."""
        self.assertEqual(translate_text("-- текст\n{ 1 }"), [[1]])

    def test_block_comment_is_skipped(self):
        """Многострочный комментарий пропускается целиком."""
        text = "(comment\nстрока один\nстрока два (вложенная)\n)\n{ 2 }"
        self.assertEqual(translate_text(text), [[2]])

    def test_numbers_with_signs(self):
        """Целые числа читаются вместе со знаком."""
        self.assertEqual(translate_text("{ 0. +17. -42 }"), [[0, 17, -42]])

    def test_leading_zero_rejected(self):
        """Число с ведущим нулём отклоняется."""
        with self.assertRaises(ConfigSyntaxError) as context:
            translate_text("var port := 012;")
        self.assertIn("ведущих нулей", context.exception.message)

    def test_number_glued_to_word_rejected(self):
        """Склейка числа и буквы отклоняется."""
        with self.assertRaises(ConfigSyntaxError) as context:
            translate_text("{ 12abc }")
        self.assertIn("после числа", context.exception.message)

    def test_string_escapes(self):
        """Escape-последовательности раскрываются в строке."""
        self.assertEqual(translate_text('@"a\\tb"'), ["a\tb"])

    def test_unclosed_string_rejected(self):
        """Незакрытая строка даёт ошибку с координатами."""
        with self.assertRaises(ConfigSyntaxError) as context:
            translate_text('var s := @"abc;')
        self.assertEqual(context.exception.line, 1)
        self.assertIn("Незакрытая строка", context.exception.message)

    def test_uppercase_name_rejected(self):
        """Имя с заглавной буквы отклоняется."""
        with self.assertRaises(ConfigSyntaxError) as context:
            translate_text("var Bad := 1;")
        self.assertIn("строчной латинской буквы", context.exception.message)

    def test_leading_underscore_rejected(self):
        """Имя с ведущим подчёркиванием отклоняется."""
        with self.assertRaises(ConfigSyntaxError):
            translate_text("var _tmp := 1;")

    def test_unknown_character_rejected(self):
        """Неизвестный символ даёт ошибку."""
        with self.assertRaises(ConfigSyntaxError) as context:
            translate_text("{ 1 ! 2 }")
        self.assertIn("Неизвестный символ", context.exception.message)

    def test_token_coordinates(self):
        """Токены получают корректные строку и столбец."""
        tokens = Lexer("{\n  42\n}").tokenize()
        number = tokens[1]
        self.assertEqual((number.line, number.col, number.value), (2, 3, "42"))


class ParserTest(unittest.TestCase):
    """Проверки синтаксического анализатора и вычислений."""

    def test_empty_containers(self):
        """Пустые массив и словарь разбираются."""
        self.assertEqual(translate_text("{}"), [[]])
        self.assertEqual(translate_text("[]"), [{}])

    def test_array_trailing_dot(self):
        """Завершающая точка в массиве допускается."""
        self.assertEqual(translate_text("{ 1. 2. }"), [[1, 2]])

    def test_nested_structures(self):
        """Вложенные массивы и словари разбираются."""
        text = "{ [ a => { 1. 2 } ]. [ b => [] ] }"
        self.assertEqual(
            translate_text(text),
            [[{"a": [1, 2]}, {"b": {}}]],
        )

    def test_dictionary_trailing_comma(self):
        """Завершающая запятая в словаре допускается."""
        self.assertEqual(translate_text("[ a => 1, ]"), [{"a": 1}])

    def test_duplicate_key_rejected(self):
        """Повтор ключа в словаре отклоняется."""
        with self.assertRaises(ConfigSyntaxError) as context:
            translate_text("[ a => 1, a => 2 ]")
        self.assertIn("Ключ уже присутствует", context.exception.message)

    def test_missing_arrow_rejected(self):
        """Отсутствие стрелки в словаре отклоняется."""
        with self.assertRaises(ConfigSyntaxError) as context:
            translate_text("[ port 8080 ]")
        self.assertIn("'=>'", context.exception.message)

    def test_array_comma_rejected(self):
        """Запятая как разделитель массива отклоняется."""
        with self.assertRaises(ConfigSyntaxError) as context:
            translate_text("{ 1, 2 }")
        self.assertIn("'.' или '}'", context.exception.message)

    def test_constant_and_postfix(self):
        """Константы вычисляются и подставляются в выражение."""
        text = "var a := 100;\nvar b := | a 1 + |;\n{ | b | }"
        self.assertEqual(translate_text(text), [[101]])

    def test_postfix_nested_min(self):
        """min() работает с результатами предыдущих операций."""
        text = "var a := 10;\n| a 1 + 20 min() |"
        self.assertEqual(translate_text(text), [11])

    def test_postfix_string_concatenation(self):
        """Сложение строк поддерживается."""
        self.assertEqual(translate_text('| @"a" @"b" + |'), ["ab"])

    def test_undefined_constant_rejected(self):
        """Обращение к необъявленной константе отклоняется."""
        with self.assertRaises(ConfigSyntaxError) as context:
            translate_text("| missing 1 + |")
        self.assertIn("Необъявленная константа", context.exception.message)

    def test_postfix_stack_underflow(self):
        """Нехватка операндов в выражении отклоняется."""
        with self.assertRaises(ConfigSyntaxError) as context:
            translate_text("| 1 + |")
        self.assertIn("Недостаточно операндов", context.exception.message)

    def test_postfix_type_mismatch(self):
        """Сложение числа и строки отклоняется."""
        with self.assertRaises(ConfigSyntaxError) as context:
            translate_text('| 1 @"a" + |')
        self.assertIn("Сложение применимо", context.exception.message)

    def test_postfix_residue(self):
        """Лишние значения на стеке отклоняются."""
        with self.assertRaises(ConfigSyntaxError) as context:
            translate_text("| 1 2 |")
        self.assertIn("лишние значения", context.exception.message)

    def test_unclosed_postfix(self):
        """Незакрытое выражение отклоняется."""
        with self.assertRaises(ConfigSyntaxError) as context:
            translate_text("var a := | 1 2 +")
        self.assertIn("Незакрытое постфиксное", context.exception.message)

    def test_missing_semicolon(self):
        """Пропущенная точка с запятой отклоняется."""
        with self.assertRaises(ConfigSyntaxError) as context:
            translate_text("var a := 1")
        self.assertIn("';'", context.exception.message)

    def test_duplicate_constant(self):
        """Повторное объявление константы отклоняется."""
        with self.assertRaises(ConfigSyntaxError) as context:
            translate_text("var a := 1;\nvar a := 2;")
        self.assertIn("уже объявлена", context.exception.message)

    def test_unclosed_block_comment(self):
        """Незакрытый комментарий отклоняется."""
        with self.assertRaises(ConfigSyntaxError) as context:
            translate_text("(comment\nтекст")
        self.assertIn("Незакрытый", context.exception.message)


class SerializerTest(unittest.TestCase):
    """Проверки сериализации значений в XML."""

    def test_declaration_and_root(self):
        """Документ начинается с декларации и содержит корень config."""
        xml_text = translate_to_xml("{ 1 }")
        self.assertTrue(xml_text.startswith("<?xml"))
        root = ElementTree.fromstring(xml_text)
        self.assertEqual(root.tag, XML_ROOT_TAG)

    def test_number_and_string_tags(self):
        """Числа и строки получают собственные теги."""
        root = ElementTree.fromstring(translate_to_xml('{ 5. @"x" }'))
        tags = [child.tag for child in root[0]]
        self.assertEqual(tags, ["number", "string"])
        self.assertEqual(root[0][0].text, "5")

    def test_dict_entry_attributes(self):
        """Словарь сериализуется в entry с атрибутом name."""
        root = ElementTree.fromstring(translate_to_xml("[ port => 8080 ]"))
        entry = root[0][0]
        self.assertEqual(entry.tag, "entry")
        self.assertEqual(entry.get("name"), "port")

    def test_empty_root(self):
        """Пустой вход даёт пустой корневой элемент."""
        xml_text = build_xml([])
        root = ElementTree.fromstring(xml_text)
        self.assertEqual(len(root), 0)

    def test_special_characters_escaped(self):
        """Спецсимволы в строке экранируются корректно."""
        xml_text = translate_to_xml('@"a<b&c"')
        root = ElementTree.fromstring(xml_text)
        self.assertEqual(root[0].text, "a<b&c")


class CliTest(unittest.TestCase):
    """Проверки интерфейса командной строки."""

    def test_stdin_success(self):
        """Текст из stdin превращается в XML в stdout."""
        result = run_cli("var a := 7;\n{ | a | }")
        self.assertEqual(result.returncode, EXIT_SUCCESS)
        self.assertIn("<number>7</number>", result.stdout)

    def test_stdin_error(self):
        """Ошибка попадает в stderr, код возврата равен 1."""
        result = run_cli("{ 1, 2 }")
        self.assertEqual(result.returncode, EXIT_FAILURE)
        self.assertEqual(result.stdout, "")
        self.assertIn("Ошибка", result.stderr)
        self.assertIn("Строка", result.stderr)

    def test_help_option(self):
        """Ключ --help выводит справку и завершается успешно."""
        result = run_cli("")
        self.assertEqual(result.returncode, EXIT_SUCCESS)
        self.assertIn("<config", result.stdout)
        help_result = subprocess.run(
            [sys.executable, "src/main.py", "--help"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            cwd=str(ROOT_DIR),
            check=False,
        )
        self.assertEqual(help_result.returncode, EXIT_SUCCESS)
        self.assertIn("usage", help_result.stdout.lower())

    def test_utf8_output(self):
        """Кириллица выводится в UTF-8 без искажений."""
        result = run_cli('@"Привет"')
        self.assertEqual(result.returncode, EXIT_SUCCESS)
        self.assertIn("Привет", result.stdout)

    def test_missing_input_file(self):
        """Отсутствующий файл даёт код 1 и сообщение об ошибке."""
        result = subprocess.run(
            [sys.executable, "src/main.py", "-i", "no_such_file.cfg"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            cwd=str(ROOT_DIR),
            check=False,
        )
        self.assertEqual(result.returncode, EXIT_FAILURE)
        self.assertIn("Ошибка", result.stderr)


class ExamplesTest(unittest.TestCase):
    """Проверки предметных примеров и файлов с ошибками."""

    def test_examples_succeed(self):
        """Каждый пример транслируется в корректный XML."""
        for name in EXAMPLE_FILES:
            with self.subTest(example=name):
                result = run_cli(read_config(name))
                self.assertEqual(
                    result.returncode,
                    EXIT_SUCCESS,
                    msg=result.stderr,
                )
                root = ElementTree.fromstring(result.stdout)
                self.assertEqual(root.tag, XML_ROOT_TAG)
                self.assertTrue(list(root))

    def test_error_files_fail(self):
        """Каждый файл с ошибкой даёт код 1 и текст в stderr."""
        for name in ERROR_FILES:
            with self.subTest(example=name):
                result = run_cli(read_config(name))
                self.assertEqual(result.returncode, EXIT_FAILURE)
                self.assertEqual(result.stdout, "")
                self.assertIn("Ошибка", result.stderr)


if __name__ == "__main__":
    unittest.main()
