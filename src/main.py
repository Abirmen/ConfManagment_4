"""Точка входа CLI: конфигурация из stdin, XML в stdout."""

import argparse
import sys
from pathlib import Path

from constants import (
    BOM_MARK,
    ERROR_PREFIX,
    EXIT_FAILURE,
    EXIT_SUCCESS,
    NEWLINE,
    SOURCE_ENCODING,
    STDIO_ENCODING,
)
from errors import ConfigSyntaxError
from lexer import Lexer
from parser import Parser
from xml_serializer import build_xml

DESCRIPTION = (
    "Транслятор учебного конфигурационного языка (вариант 2) в XML. "
    "Входной текст читается из стандартного ввода в кодировке UTF-8, "
    "готовый XML выводится в стандартный вывод."
)

EPILOG = (
    "Синтаксис варианта 2:\n"
    "  -- текст          однострочный комментарий\n"
    "  (comment ... )    многострочный комментарий\n"
    "  [+-]число         целое число без ведущих нулей\n"
    '  @"текст"          строка\n'
    "  { a. b. c }       массив, элементы разделены точкой\n"
    "  [ k => v, ... ]   словарь, элементы разделены запятой\n"
    "  var имя := знач;  объявление константы\n"
    "  | имя 1 + |       постфиксное выражение, операции + и min()\n"
)

INPUT_HELP = "файл с конфигурацией; по умолчанию читается стандартный ввод"


def configure_stdio():
    """Перевести стандартные потоки в кодировку UTF-8."""
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding=STDIO_ENCODING)


def read_source(path):
    """Прочитать входной текст из файла или стандартного ввода."""
    if path is None:
        return sys.stdin.read().lstrip(BOM_MARK)
    return Path(path).read_text(encoding=SOURCE_ENCODING)


def translate(text):
    """Перевести текст конфигурации в отформатированный XML."""
    tokens = Lexer(text).tokenize()
    values = Parser(tokens).parse()
    return build_xml(values)


def build_argument_parser():
    """Создать парсер аргументов командной строки."""
    parser = argparse.ArgumentParser(
        prog="python src/main.py",
        description=DESCRIPTION,
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "-i",
        "--input",
        metavar="ПУТЬ",
        default=None,
        help=INPUT_HELP,
    )
    return parser


def main(argv=None):
    """Запустить транслятор и вернуть код завершения процесса."""
    configure_stdio()
    arguments = build_argument_parser().parse_args(argv)
    try:
        xml_text = translate(read_source(arguments.input))
    except (ConfigSyntaxError, OSError, UnicodeDecodeError) as error:
        sys.stderr.write(f"{ERROR_PREFIX}{error}{NEWLINE}")
        return EXIT_FAILURE
    sys.stdout.write(xml_text)
    sys.stdout.write(NEWLINE)
    return EXIT_SUCCESS


if __name__ == "__main__":
    sys.exit(main())
