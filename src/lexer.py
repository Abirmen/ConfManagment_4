"""Лексический анализатор учебного конфигурационного языка."""

from dataclasses import dataclass

from constants import (
    BLOCK_COMMENT_START_RE,
    DIGITS,
    ESCAPE_CHAR,
    ESCAPE_SEQUENCES,
    HYPHEN,
    KEYWORDS,
    KIND_EOF,
    KIND_NAME,
    KIND_NUMBER,
    KIND_STRING,
    NAME_RE,
    NEWLINE,
    NUMBER_RE,
    ONE,
    ONE_CHAR_TOKENS,
    PAREN_CLOSE,
    PAREN_OPEN,
    SIGN_CHARS,
    STRING_PREFIX,
    STRING_QUOTE,
    TWO,
    TWO_CHAR_TOKENS,
    UNDERSCORE,
    WHITESPACE_CHARS,
    ZERO,
)
from errors import ConfigSyntaxError

MESSAGE_BAD_NAME = "Имя должно начинаться со строчной латинской буквы"
MESSAGE_BAD_ESCAPE = "Неизвестная escape-последовательность"
MESSAGE_INCOMPLETE_ESCAPE = "Незавершённая escape-последовательность"
MESSAGE_LEADING_ZERO = "Число не должно содержать ведущих нулей"
MESSAGE_NUMBER_TAIL = "Недопустимый символ сразу после числа"
MESSAGE_UNCLOSED_COMMENT = "Незакрытый многострочный комментарий"
MESSAGE_UNCLOSED_STRING = "Незакрытая строка"
MESSAGE_UNKNOWN_CHARACTER = "Неизвестный символ"


@dataclass(frozen=True)
class Token:
    """Один токен с координатами в исходном тексте."""

    kind: str
    value: str
    line: int
    col: int


class Lexer:
    """Преобразует текст конфигурации в поток токенов."""

    def __init__(self, text):
        """Сохранить текст и установить курсор в начало."""
        self._text = text
        self._pos = ZERO
        self._line = ONE
        self._col = ONE

    def tokenize(self):
        """Вернуть список токенов, завершающийся токеном EOF."""
        tokens = []
        while True:
            token = self.next_token()
            tokens.append(token)
            if token.kind == KIND_EOF:
                return tokens

    def next_token(self):
        """Вернуть очередной токен, пропустив пробелы и комментарии."""
        self._skip_ignored()
        if self._at_end():
            return self._make_token(KIND_EOF, "", self._line, self._col)
        char = self._peek()
        if char in DIGITS or self._is_signed_number():
            return self._read_number()
        if char == STRING_PREFIX:
            return self._read_string()
        if char.isalpha() or char == UNDERSCORE:
            return self._read_identifier()
        return self._read_operator()

    def _make_token(self, kind, value, line, col):
        """Создать токен с указанными типом, текстом и позицией."""
        return Token(kind, value, line, col)

    def _at_end(self):
        """Проверить, что курсор дошёл до конца текста."""
        return self._pos >= len(self._text)

    def _peek(self, offset=ZERO):
        """Вернуть символ со сдвигом offset или пустую строку."""
        index = self._pos + offset
        if index >= len(self._text):
            return ""
        return self._text[index]

    def _is_signed_number(self):
        """Проверить, что знак перед курсором открывает число."""
        if self._peek() not in SIGN_CHARS:
            return False
        return self._peek(ONE) in DIGITS

    def _move(self, count):
        """Сдвинуть курсор на count символов, обновив координаты."""
        for _ in range(count):
            if self._text[self._pos] == NEWLINE:
                self._line += ONE
                self._col = ONE
            else:
                self._col += ONE
            self._pos += ONE

    def _fail(self, message, index):
        """Прервать разбор ошибкой в позиции index."""
        col = self._col + (index - self._pos)
        raise ConfigSyntaxError(message, self._line, col)

    def _skip_ignored(self):
        """Пропустить пробелы и комментарии перед очередным токеном."""
        while True:
            self._skip_whitespace()
            if self._starts_line_comment():
                self._skip_line_comment()
                continue
            if self._starts_block_comment():
                self._skip_block_comment()
                continue
            return

    def _skip_whitespace(self):
        """Пропустить пробельные символы."""
        while not self._at_end() and self._peek() in WHITESPACE_CHARS:
            self._move(ONE)

    def _starts_line_comment(self):
        """Проверить начало однострочного комментария '--'."""
        return self._peek() == HYPHEN and self._peek(ONE) == HYPHEN

    def _skip_line_comment(self):
        """Пропустить символы до конца текущей строки."""
        while not self._at_end() and self._peek() != NEWLINE:
            self._move(ONE)

    def _starts_block_comment(self):
        """Проверить начало блока '(comment'."""
        return BLOCK_COMMENT_START_RE.match(self._text, self._pos) is not None

    def _skip_block_comment(self):
        """Пропустить блок (comment ... ) с учётом вложенных скобок."""
        line = self._line
        col = self._col
        match = BLOCK_COMMENT_START_RE.match(self._text, self._pos)
        self._move(match.end() - self._pos)
        depth = ONE
        while not self._at_end():
            char = self._peek()
            if char == PAREN_OPEN:
                depth += ONE
            elif char == PAREN_CLOSE:
                depth -= ONE
                if depth == ZERO:
                    self._move(ONE)
                    return
            self._move(ONE)
        raise ConfigSyntaxError(MESSAGE_UNCLOSED_COMMENT, line, col)

    def _read_number(self):
        """Прочитать целое число по шаблону [1-9][0-9]*|0."""
        line = self._line
        col = self._col
        match = NUMBER_RE.match(self._text, self._pos)
        self._check_number_tail(match.end())
        self._move(match.end() - self._pos)
        return self._make_token(KIND_NUMBER, match.group(), line, col)

    def _check_number_tail(self, end):
        """Проверить, что число не склеено с буквами и без нулей."""
        if end >= len(self._text):
            return
        char = self._text[end]
        if char in DIGITS:
            self._fail(MESSAGE_LEADING_ZERO, end)
        if char.isalpha() or char == UNDERSCORE:
            self._fail(MESSAGE_NUMBER_TAIL, end)

    def _read_string(self):
        """Прочитать строковый литерал вида @"текст"."""
        line = self._line
        col = self._col
        self._move(ONE)
        self._move(ONE)
        chars = []
        while not self._at_end():
            char = self._peek()
            if char == STRING_QUOTE:
                self._move(ONE)
                return self._make_token(KIND_STRING, "".join(chars), line, col)
            if char == NEWLINE:
                break
            chars.append(self._read_string_char())
        raise ConfigSyntaxError(MESSAGE_UNCLOSED_STRING, line, col)

    def _read_string_char(self):
        """Прочитать один символ строки с учётом escape-последовательностей."""
        char = self._peek()
        if char != ESCAPE_CHAR:
            self._move(ONE)
            return char
        return self._read_escape()

    def _read_escape(self):
        """Прочитать escape-последовательность и вернуть её значение."""
        self._move(ONE)
        if self._at_end():
            self._fail(MESSAGE_INCOMPLETE_ESCAPE, self._pos)
        char = self._peek()
        if char not in ESCAPE_SEQUENCES:
            self._fail(MESSAGE_BAD_ESCAPE, self._pos)
        self._move(ONE)
        return ESCAPE_SEQUENCES[char]

    def _read_identifier(self):
        """Прочитать имя или ключевое слово языка."""
        line = self._line
        col = self._col
        match = NAME_RE.match(self._text, self._pos)
        if match is None:
            self._fail(MESSAGE_BAD_NAME, self._pos)
        word = match.group()
        self._move(len(word))
        kind = KEYWORDS.get(word, KIND_NAME)
        return self._make_token(kind, word, line, col)

    def _read_operator(self):
        """Прочитать знак пунктуации или оператор."""
        line = self._line
        col = self._col
        text = self._text[self._pos:self._pos + TWO]
        kind = TWO_CHAR_TOKENS.get(text)
        if kind is None:
            text = text[:ONE]
            kind = ONE_CHAR_TOKENS.get(text)
        if kind is None:
            self._fail(MESSAGE_UNKNOWN_CHARACTER, self._pos)
        self._move(len(text))
        return self._make_token(kind, text, line, col)
