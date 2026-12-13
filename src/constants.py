"""Именованные константы, общие для модулей транслятора."""

import re

EXIT_SUCCESS = 0
EXIT_FAILURE = 1

ZERO = 0
ONE = 1
TWO = 2

STDIO_ENCODING = "utf-8"
SOURCE_ENCODING = "utf-8-sig"
BOM_MARK = "\ufeff"
NEWLINE = "\n"
ERROR_PREFIX = "Ошибка: "

KIND_EOF = "EOF"
KIND_NAME = "NAME"
KIND_NUMBER = "NUMBER"
KIND_STRING = "STRING"
KIND_VAR = "VAR"
KIND_ASSIGN = "ASSIGN"
KIND_ARROW = "ARROW"
KIND_SEMICOLON = "SEMICOLON"
KIND_LBRACE = "LBRACE"
KIND_RBRACE = "RBRACE"
KIND_LBRACKET = "LBRACKET"
KIND_RBRACKET = "RBRACKET"
KIND_LPAREN = "LPAREN"
KIND_RPAREN = "RPAREN"
KIND_DOT = "DOT"
KIND_COMMA = "COMMA"
KIND_PIPE = "PIPE"
KIND_PLUS = "PLUS"

OP_NUMBER = "OP_NUMBER"
OP_STRING = "OP_STRING"
OP_REFERENCE = "OP_REFERENCE"
OP_PLUS = "OP_PLUS"
OP_MIN = "OP_MIN"

KEYWORDS = {"var": KIND_VAR}
MIN_FUNCTION_NAME = "min"

TWO_CHAR_TOKENS = {
    ":=": KIND_ASSIGN,
    "=>": KIND_ARROW,
}

ONE_CHAR_TOKENS = {
    "{": KIND_LBRACE,
    "}": KIND_RBRACE,
    "[": KIND_LBRACKET,
    "]": KIND_RBRACKET,
    "(": KIND_LPAREN,
    ")": KIND_RPAREN,
    ".": KIND_DOT,
    ",": KIND_COMMA,
    ";": KIND_SEMICOLON,
    "|": KIND_PIPE,
    "+": KIND_PLUS,
}

NUMBER_RE = re.compile(r"[+-]?([1-9][0-9]*|0)")
NAME_RE = re.compile(r"[a-z][a-z0-9_]*")
BLOCK_COMMENT_START_RE = re.compile(r"\(\s*comment(?![a-z0-9_])")

PAREN_OPEN = "("
PAREN_CLOSE = ")"

DIGITS = frozenset("0123456789")
SIGN_CHARS = frozenset("+-")
HYPHEN = "-"
UNDERSCORE = "_"
STRING_PREFIX = "@"
STRING_QUOTE = '"'
ESCAPE_CHAR = "\\"
ESCAPE_SEQUENCES = {
    '"': '"',
    "\\": "\\",
    "n": "\n",
    "t": "\t",
}
WHITESPACE_CHARS = frozenset(" \t\r\n\f\v")

XML_ENCODING = "utf-8"
XML_ROOT_TAG = "config"
XML_NUMBER_TAG = "number"
XML_STRING_TAG = "string"
XML_ARRAY_TAG = "array"
XML_DICT_TAG = "dict"
XML_ENTRY_TAG = "entry"
XML_NAME_ATTRIBUTE = "name"
XML_INDENT = "  "
